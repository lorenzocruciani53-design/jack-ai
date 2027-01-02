"""Il contenuto di un documento, comunque lo scriva un'AI (app/tabelle_scritte.py): una tabella scritta come testo, righe coi nomi delle colonne, dati sotto un altro nome. Il 25/12/2026,
con un'AI vera, «fammi un Excel con le ricevute» e' stato rifiutato quattro volte di fila perche' la tabella era un testo. Senza AI e senza dati veri: si rilegge il file che ne esce."""
import os
os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", JACK_PERSONALE="", JACK_SFONDO="", AMMINISTRATORI="")
os.environ.setdefault("SECRET_KEY", "t")
import asyncio, datetime, io, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

import docx
import openpyxl

from app import ai_router, documenti, media, tabelle_scritte as T

ok = True


def chk(nome, vero, extra=""):
    global ok
    ok &= bool(vero)
    print("OK  " if vero else "FAIL", nome, "" if vero else extra)


def chiama(argomenti: dict) -> tuple[str, bytes]:
    """Lo strumento come lo chiama un'AI: (che cosa le risponde, il file)."""
    stato = {"messages": [], "username": "prova.tabelle", "prefs": {}, "user_message": "fammi un file", "media": [], "passi": [], "fonti": [], "nomi_attivi": {"crea_file"}}
    asyncio.run(ai_router._esegui_chiamata(stato, {"id": "c1", "function": {"name": "crea_file", "arguments": json.dumps(argomenti)}}))
    return stato["messages"][-1]["content"], media.ottieni_media(stato["media"][0].rsplit("/", 1)[-1])[1] if stato["media"] else b""


def celle(dati: bytes, quale: int = 0) -> list[list]:
    if not dati:
        return []
    libro = openpyxl.load_workbook(io.BytesIO(dati))
    return [[f"{c:%d/%m/%Y}" if isinstance(c, datetime.date) else c for c in r] for r in libro[libro.sheetnames[quale]].iter_rows(values_only=True)]


GIUSTA = [["Data", "Negozio", "Importo"], ["14/12/2026", "Vivaio Verdi", 132.75], ["21/11/2026", "Libreria Anita", 57], ["03/11/2026", "Ferramenta Bassi", 23.9]]
CSV = "Data,Negozio,Importo\n14/12/2026,Vivaio Verdi,132.75\n21/11/2026,Libreria Anita,57\n03/11/2026,Ferramenta Bassi,23.90"
SCHEDE = [dict(zip(GIUSTA[0], r)) for r in GIUSTA[1:]]

# ------------------------------------------------------------------ un Excel, in tutti i modi in cui un'AI lo chiede
MODI = {
    "la chiamata rifiutata quattro volte: il testo dentro a «sezioni»": {"sezioni": [{"titolo": "Scontrini", "testo": CSV}]},
    "come si deve": {"fogli": [{"nome": "Scontrini", "righe": GIUSTA}]},
    "«tabella» scritta come testo": {"tabella": CSV},
    "«fogli» scritto come testo": {"fogli": CSV},
    "le righe di un foglio come testo": {"fogli": [{"nome": "Scontrini", "righe": CSV}]},
    "ogni riga una stringa": {"fogli": [{"nome": "Scontrini", "righe": CSV.split("\n")}]},
    "righe coi nomi delle colonne": {"fogli": [{"nome": "Scontrini", "righe": SCHEDE}]},
    "righe coi nomi delle colonne, in «tabella»": {"tabella": SCHEDE},
    "le righe al posto dei fogli": {"fogli": GIUSTA},
    "le schede al posto dei fogli": {"fogli": SCHEDE},
    "un foglio solo, non in un elenco": {"fogli": {"nome": "Scontrini", "righe": GIUSTA}},
    "un foglio per nome": {"fogli": {"Scontrini": GIUSTA}},
    "intestazioni a parte": {"fogli": [{"nome": "Scontrini", "intestazioni": GIUSTA[0], "righe": GIUSTA[1:]}]},
    "intestazioni a parte e ripetute": {"fogli": [{"nome": "Scontrini", "colonne": GIUSTA[0], "righe": GIUSTA}]},
    "in inglese": {"fogli": [{"name": "Scontrini", "headers": GIUSTA[0], "rows": GIUSTA[1:]}]},
    "una lista per colonna": {"fogli": [{"nome": "Scontrini", "righe": {n: [r[i] for r in GIUSTA[1:]] for i, n in enumerate(GIUSTA[0])}}]},
    "col segno |": {"sezioni": "| Data | Negozio | Importo |\n|---|---:|:---|\n| 14/12/2026 | Vivaio Verdi | 132,75 |\n| 21/11/2026 | Libreria Anita | 57 |\n| 03/11/2026 | Ferramenta Bassi | 23,90 |"},
    "col punto e virgola e i centesimi con la virgola": {"sezioni": [{"titolo": "", "testo": CSV.replace(",", ";").replace(".75", ",75").replace(".90", ",90")}]},
    "con la virgola anche per i centesimi": {"sezioni": [{"titolo": "", "testo": CSV.replace("132.75", "132,75").replace("23.90", "23,90")}]},
    "col titolo sopra, e chiusa in un riquadro": {"sezioni": [{"testo": "Scontrini di Natale\n```csv\n" + CSV + "\n```"}]},
    "coi tabulatori": {"contenuto": CSV.replace(",", "\t")},
    "sotto un altro nome": {"dati": GIUSTA},
    "colonne e righe fuori da tutto": {"colonne": GIUSTA[0], "righe": GIUSTA[1:]},
    "colonne fuori e righe in «tabella»": {"colonne": GIUSTA[0], "tabella": GIUSTA[1:]},
    "una scheda per ogni ricevuta": {"sezioni": [{"titolo": f"Ricevuta {i}", "testo": "\n".join(f"{k}: {v}" for k, v in s.items())} for i, s in enumerate(SCHEDE)]},
    "le schede con le righe vuote in mezzo": {"sezioni": [{"testo": "\n\n".join("\n".join(f"- **{k}**: {v}" for k, v in s.items()) for s in SCHEDE)}]},
}
for nome, argomenti in MODI.items():
    detto, dati = chiama({"formato": "excel", "titolo": "Scontrini", **argomenti})
    chk(f"Excel, {nome}", celle(dati) == GIUSTA, (detto[:160], celle(dati)))

detto, dati = chiama({"formato": "excel", "titolo": "Due mesi", "sezioni": [{"titolo": "Novembre", "testo": CSV}, {"titolo": "Dicembre", "testo": CSV.replace("Verdi", "Neri")}]})
chk("Excel: due tabelle, due fogli coi loro nomi", openpyxl.load_workbook(io.BytesIO(dati)).sheetnames == ["Novembre", "Dicembre"] and celle(dati, 1)[1][1] == "Vivaio Neri", (detto, celle(dati, 1)))
detto, dati = chiama({"formato": "excel", "titolo": "Conto", "tabella": CSV + "\nTotale,,213.65"})
chk("Excel: il totale in fondo resta", celle(dati)[-1] == ["Totale", None, 213.65] or celle(dati)[-1] == ["Totale", "", 213.65], celle(dati))
detto, dati = chiama({"formato": "excel", "titolo": "Spesa", "sezioni": [{"titolo": "Spesa", "testo": "- latte\n- uova\n- pane"}]})
chk("Excel: un elenco e' una colonna", celle(dati) == [["Spesa"], ["latte"], ["uova"], ["pane"]], celle(dati))
detto, dati = chiama({"formato": "excel", "titolo": "Scheda", "sezioni": [{"titolo": "", "testo": "Nome: Anna Verdi\nCittà: Terni\nEtà: 34"}]})
chk("Excel: una scheda sola, voce e valore", celle(dati) == [["Voce", "Valore"], ["Nome", "Anna Verdi"], ["Città", "Terni"], ["Età", 34]], celle(dati))

# ------------------------------------------------------------------ quello che una tabella non e'
for nome, argomenti in {"senza niente": {}, "un discorso": {"sezioni": [{"titolo": "Natale", "testo": "Quest'anno, come sempre, siamo stati bene, e anche la nonna, che aveva la febbre, e' venuta a pranzo con noi e ha portato i suoi biscotti.\n"
                                                                                             "Il pranzo e' durato fino alle cinque."}]}, "righe vuote": {"fogli": [{"nome": "A", "righe": []}]}}.items():
    detto, dati = chiama({"formato": "excel", "titolo": "X", **argomenti})
    chk(f"Excel, {nome}: dice come si fa, con la chiamata pronta", not dati and "«fogli»" in detto and "righe" in detto and '[["Data"' in detto, detto)
chk("una frase con le virgole non e' una tabella", not T.dal_testo("Ciao, come stai?\nBene, grazie, e tu, dimmi, che fai?"), T.dal_testo("Ciao, come stai?\nBene, grazie, e tu, dimmi, che fai?"))
chk("una riga sola nemmeno", not T.dal_testo("Data,Negozio,Importo"))
chk("un indirizzo resta intero", T.dal_testo('Nome,Indirizzo\nAnna,"Via Roma 3, Terni"') == [["Nome", "Indirizzo"], ["Anna", "Via Roma 3, Terni"]], T.dal_testo('Nome,Indirizzo\nAnna,"Via Roma 3, Terni"'))

# ------------------------------------------------------------------ un numero sbagliato in un foglio non lo vede nessuno: se le virgole si leggono in piu' modi non si indovina (25/12/2026)
for nome, testo, vuole in (
        ("il prezzo prima della quantità", "Prodotto,Prezzo,Quantità\nLatte,1,20,2\nPane,2,50,1\nUova,3,10,6", [["Latte", 1.2, 2], ["Pane", 2.5, 1], ["Uova", 3.1, 6]]),
        ("quantità, prezzo e totale intero", "Prodotto,Quantità,Prezzo,Totale\nPane,2,1,50,3\nMele,4,2,25,9", [["Pane", 2, 1.5, 3], ["Mele", 4, 2.25, 9]]),
        ("con lo spazio dopo la virgola delle colonne", "Nome, Punti, Altro\nAda, 7,25, 3", [["Ada", 7.25, 3]]),
        ("un indirizzo col numero", "Nome,Indirizzo,Età\nMario,Via Roma, 12, 45\nAda,Via Po, 3, 38", None), ("un indirizzo, tutto attaccato", "Nome,Indirizzo,Età\nMario,Via Roma,12,45", None),
        ("due modi buoni tutti e due", "Prodotto,Quantità,Prezzo,Totale\nPane,2,15,50,31", None), ("un nome con la virgola in una riga", "Cliente,Importo\nAnna,40\nRossi, Mario,50\nLuca,60", None)):
    for dove in ({"fogli": [{"nome": "S", "righe": testo}]}, {"sezioni": [{"titolo": "", "testo": testo}]}):
        detto, dati = chiama({"formato": "excel", "titolo": "S", **dove})
        chk(f"Excel, {nome}{' (dentro a «sezioni»)' if 'sezioni' in dove else ''}: {'giusto' if vuole else 'non indovina, chiede le liste'}", celle(dati)[1:] == vuole if vuole else not dati and "servono le righe" in detto, (detto[:120], celle(dati)))
MINUSCOLE = {"data": ["14/12", "15/12"], "negozio": ["Vivaio", "Bar"], "importo": [132.75, 4]}
A_RIGHE = [dict(zip(MINUSCOLE, r)) for r in zip(*MINUSCOLE.values())]
for nome, argomenti in {"una lista per colonna": {"fogli": [{"nome": "R", "righe": MINUSCOLE}]}, "le colonne al posto dei fogli": {"fogli": MINUSCOLE}, "le colonne dentro al foglio": {"fogli": [{"nome": "R", **MINUSCOLE}]},
                        "le righe al posto dei fogli": {"fogli": A_RIGHE}, "in «tabella»": {"tabella": A_RIGHE}, "in «righe»": {"fogli": [{"nome": "R", "righe": A_RIGHE}]}, "sotto un nome qualunque": {"ricevute": A_RIGHE}}.items():
    detto, dati = chiama({"formato": "excel", "titolo": "Ricevute", **argomenti})
    chk(f"Excel, la colonna «data» non e' «i dati»: {nome}", celle(dati) == [["data", "negozio", "importo"], ["14/12", "Vivaio", 132.75], ["15/12", "Bar", 4]], (detto[:160], celle(dati)))
detto, dati = chiama({"formato": "excel", "titolo": "Casa", "entrate": A_RIGHE, "uscite": [["voce", "euro"], ["luce", 40]]})
chk("Excel, due tabelle ognuna col suo nome: due fogli", dati and openpyxl.load_workbook(io.BytesIO(dati)).sheetnames == ["entrate", "uscite"] and celle(dati, 1) == [["voce", "euro"], ["luce", 40]], (detto[:160], celle(dati)))
detto, dati = chiama({"formato": "word", "titolo": "Ricevute", "ricevute": A_RIGHE})
chk("Word, una tabella sotto un nome qualunque: e' una tabella", dati and [c.text for c in docx.Document(io.BytesIO(dati)).tables[0].rows[1].cells] == ["14/12", "Vivaio", "132.75"], detto[:160])
detto, dati = chiama({"formato": "word", "titolo": "Libro", "capitoli": [{"titolo": "Uno", "testo": "C'era una volta."}, {"titolo": "Due", "testo": "E poi basta."}]})
chk("Word, i capitoli sotto un nome qualunque: restano testo", dati and {"Uno", "C'era una volta.", "Due", "E poi basta."} <= {p.text for p in docx.Document(io.BytesIO(dati)).paragraphs}, detto[:160])
for nome, argomenti in {"lingua e stile": {"lingua": "italiano", "stile": "formale"}, "quello che pensava": {"pensiero": "L'utente vuole una lettera formale."}, "su quale PC": {"pc": "PC1"}}.items():
    detto, dati = chiama({"formato": "word", "titolo": "Lettera", **argomenti})
    chk(f"Word col contenuto dimenticato, {nome}: non lo riempie con quello", not dati and "vuoto" in detto, (detto[:160]))

# ------------------------------------------------------------------ un Word, coi nomi giusti o no
TESTO = "Gentile direttore, comunico la disdetta."


def parole(dati: bytes) -> list[str]:
    return [p.text for p in docx.Document(io.BytesIO(dati)).paragraphs if p.text.strip()] if dati else []


for nome, argomenti in {"come si deve": {"sezioni": [{"titolo": "", "testo": TESTO}]}, "un testo solo": {"sezioni": TESTO}, "un elenco di testi": {"sezioni": [TESTO]}, "«contenuto» dentro": {"sezioni": [{"titolo": "", "contenuto": TESTO}]},
                        "in inglese": {"sezioni": [{"heading": "", "content": TESTO}]}, "«paragrafi»": {"sezioni": [{"paragrafi": [TESTO]}]}, "fuori da tutto": {"testo": TESTO}, "«contenuto» fuori": {"contenuto": [{"testo": TESTO}]}}.items():
    detto, dati = chiama({"formato": "word", "titolo": "Disdetta", **argomenti})
    chk(f"Word, {nome}", TESTO in parole(dati), (detto[:200], parole(dati)))
detto, dati = chiama({"formato": "word", "titolo": "Lista", "sezioni": [{"title": "Da fare", "items": ["chiamare Anna", "pagare la luce"]}]})
chk("Word: titolo ed elenco coi nomi inglesi", {"Da fare", "chiamare Anna", "pagare la luce"} <= set(parole(dati)), parole(dati))
detto, dati = chiama({"formato": "word", "titolo": "Conto", "sezioni": [{"titolo": "", "testo": "Ecco."}], "tabella": CSV})
chk("Word: la tabella scritta come testo e' una tabella vera", [[c.text for c in r.cells] for r in docx.Document(io.BytesIO(dati)).tables[0].rows][1] == ["14/12/2026", "Vivaio Verdi", "132.75"],
    [[[c.text for c in r.cells] for r in t.rows] for t in docx.Document(io.BytesIO(dati)).tables])

# ------------------------------------------------------------------ numeri, soldi, percentuali e date veri: si sommano e si mettono in ordine (25/12/2026)
detto, dati = chiama({"formato": "excel", "titolo": "Conti", "fogli": [{"nome": "Conti", "righe": [["Data", "Voce", "Importo", "Sconto", "Telefono", "Ora", "2026"], ["14/12/2026", "Vivaio", "1.132,75 €", "12,5%", "3335550147", "18:30", "1.234"],
                                                                                                         ["2026-01-05", "Bar", "€ 4", "10%", "333 5550148", "9:05", "7,5"], ["31/02/2026", "Errore", "-20,00 euro", "n.d.", "0773 555012", "25:10", ""],
                                                                                                         ["Totale", "", "=SOMMA(C2:C4)", "", "", "", ""]]}]})
foglio = openpyxl.load_workbook(io.BytesIO(dati)).active if dati else None
v = [[c.value for c in r] for r in foglio.iter_rows()] if dati else []
chk("i soldi sono numeri col loro segno", v and [r[2] for r in v[1:4]] == [1132.75, 4, -20] and foglio["C2"].number_format == '#,##0.00\\ "€"', (v, detto))
chk("le percentuali", v and [r[3] for r in v[1:4]] == [0.125, 0.1, "n.d."] and (foglio["D2"].number_format, foglio["D3"].number_format) == ("0.0%", "0%"), v)
chk("le date sono date, quelle impossibili restano scritte", v and v[1][0] == datetime.datetime(2026, 12, 14) and v[2][0] == datetime.datetime(2026, 1, 5) and v[3][0] == "31/02/2026" and foglio["A2"].number_format == "dd/mm/yyyy", v)
chk("i telefoni restano com'erano, l'ora e' un'ora", v and v[1][4] == "3335550147" and v[3][4] == "0773 555012" and v[1][5] == datetime.time(18, 30) and v[3][5] == "25:10", v)
chk("la riga dei nomi resta di parole", v and v[0] == ["Data", "Voce", "Importo", "Sconto", "Telefono", "Ora", "2026"] and v[1][6] == 1234 and v[2][6] == 7.5, v)
chk("la formula ha il nome giusto e il suo risultato", v and v[4][2] == "=SUM(C2:C4)" and openpyxl.load_workbook(io.BytesIO(dati), data_only=True).active["C5"].value == 1116.75, (v and v[4], dati and openpyxl.load_workbook(io.BytesIO(dati), data_only=True).active["C5"].value))
detto, dati = chiama({"formato": "excel", "titolo": "Senza nomi", "fogli": [{"nome": "A", "righe": [["14/12/2026", "12,50 €"], ["15/12/2026", "3 €"]]}]})
chk("senza la riga dei nomi, anche la prima e' di dati", dati and openpyxl.load_workbook(io.BytesIO(dati)).active["B1"].value == 12.5, celle(dati))
detto, dati = chiama({"formato": "excel", "titolo": "Candidati", "sezioni": [{"titolo": "Candidati forno", "testo": "Nome;Telefono;Lavoro;Da quando\n"}, {"titolo": "", "testo": "Sonia Ferri;333 5550147;banco;18 gennaio 2027\n"},
                                                                                {"titolo": "", "testo": "Ines Caruso;333 5550162;banco;25 gennaio 2027\n"}]})
chk("ogni sezione e' una riga", celle(dati) == [["Nome", "Telefono", "Lavoro", "Da quando"], ["Sonia Ferri", "333 5550147", "banco", "18 gennaio 2027"], ["Ines Caruso", "333 5550162", "banco", "25 gennaio 2027"]], celle(dati))
detto, dati = chiama({"formato": "excel", "titolo": "Candidati", "sezioni": [{"titolo": "Nome", "testo": "Ferri Sonia\nCaruso Ines\nPozzo Walter"}, {"titolo": "Telefono", "testo": "333 5550147\n333 5550162\n333 5550133"}, {"titolo": "Lavoro", "testo": "- banco\n- banco\n- forno"}]})
chk("ogni sezione e' una colonna", celle(dati) == [["Nome", "Telefono", "Lavoro"], ["Ferri Sonia", "333 5550147", "banco"], ["Caruso Ines", "333 5550162", "banco"], ["Pozzo Walter", "333 5550133", "forno"]], celle(dati))
detto, dati = chiama({"formato": "excel", "titolo": "Candidati", "sezioni": [{"titolo": "Candidati", "testo": "Elenco dei curriculum"}], "tabella": [["nome", "telefono", "lavoro"]]})
chk("solo i nomi delle colonne: non e' un foglio fatto", not dati and detto.startswith("NON CREATO") and "«fogli»" in detto, detto[:200])
detto, dati = chiama({"formato": "excel", "titolo": "Conto", "tabella": [["voce", "euro"]], "sezioni": [{"titolo": "Conto", "testo": "voce;euro\nluce;40\ngas;35"}]})
chk("la tabella ha solo i nomi, i dati stanno sotto: valgono i dati", celle(dati) == [["voce", "euro"], ["luce", 40], ["gas", 35]], celle(dati))
from app import non_chiesto   # noqa: E402
chk("un foglio vuoto, se lo vuole vuoto", non_chiesto.foglio_vuoto("Fammi un foglio Excel vuoto con le colonne data e ore") and non_chiesto.foglio_vuoto("a blank timesheet") and non_chiesto.foglio_vuoto("le colonne nome e firma, lo compilo io") and not non_chiesto.foglio_vuoto("fammi un foglio coi telefoni"))

# una sezione per ogni casella: «Nome» Sonia, «Telefono» 333…, «Nome» Ines, «Telefono»… (25/12/2026: sei curriculum in una colonna sola)
def _sezioni(*coppie):
    return [{"titolo": a, "testo": b} for a, b in coppie]
GIRI = _sezioni(("Nome", "Sonia Ferri"), ("Telefono", "333 5550147"), ("Lavoro", "banco"), ("Nome", "Ines Caruso"), ("Telefono", "333 5550162"), ("Lavoro", "banco"), ("Nome", "Ugo Bellini"), ("Telefono", "333 5550155"), ("Lavoro", "forno"))
chk("i titoli che ricominciano sono le colonne", T.dalle_parti(GIRI)[0]["righe"] == [["Nome", "Telefono", "Lavoro"], ["Sonia Ferri", "333 5550147", "banco"], ["Ines Caruso", "333 5550162", "banco"], ["Ugo Bellini", "333 5550155", "forno"]], T.dalle_parti(GIRI))
chk("se a uno manca il telefono la casella resta vuota", T.dalle_parti(GIRI[:4] + GIRI[5:])[0]["righe"][2] == ["Ines Caruso", "", "banco"], T.dalle_parti(GIRI[:4] + GIRI[5:]))
chk("una sezione per persona: il titolo e' il suo nome", T.dalle_parti(_sezioni(("Sonia Ferri", "Telefono: 333 5550147\nLavoro: banco"), ("Ines Caruso", "Telefono: 333 5550162\nLavoro: banco")))[0]["righe"] ==
    [["Nome", "Telefono", "Lavoro"], ["Sonia Ferri", "333 5550147", "banco"], ["Ines Caruso", "333 5550162", "banco"]])
chk("una sezione per negozio, con le virgole dei centesimi", T.dalle_parti(_sezioni(("Vivaio", "Data: 14/12/2026\nImporto: 132,75"), ("Ferramenta", "Data: 15/12/2026\nImporto: 20,00")))[0]["righe"] ==
    [["Voce", "Data", "Importo"], ["Vivaio", "14/12/2026", "132,75"], ["Ferramenta", "15/12/2026", "20,00"]])
chk("se il titolo c'e' gia' fra i dati non si ripete", T.dalle_parti(_sezioni(("Sonia", "Nome: Sonia\nLavoro: banco"), ("Ines", "Nome: Ines\nLavoro: forno")))[0]["righe"] == [["Nome", "Lavoro"], ["Sonia", "banco"], ["Ines", "forno"]])
detto, dati = chiama({"formato": "excel", "titolo": "Candidati", "sezioni": GIRI})
chk("e il foglio esce con le sue colonne", celle(dati)[:2] == [["Nome", "Telefono", "Lavoro"], ["Sonia Ferri", "333 5550147", "banco"]] and len(celle(dati)) == 4, celle(dati))

# le righe scritte come testo dentro il foglio (26/12/2026: tornava «servono le righe», e le righe c'erano)
CORSI = [["Persona", "Corso", "Scadenza"], ["Ada Riva", "Antincendio", "12/03/2027"], ["Bruno Testa", "Primo soccorso", "04/05/2027"]]
for come, dati_ in (("nei fogli", {"fogli": [{"nome": "Corsi", "righe": json.dumps(CORSI, ensure_ascii=False)}]}), ("tutto l'elenco dei fogli", {"fogli": json.dumps([{"nome": "Corsi", "righe": CORSI}], ensure_ascii=False)}),
                    ("in «righe»", {"righe": json.dumps(CORSI, ensure_ascii=False)}), ("in «tabella»", {"tabella": json.dumps(CORSI, ensure_ascii=False)})):
    detto, dati = chiama({"formato": "excel", "titolo": "Corsi", **dati_})
    chk(f"righe scritte come testo, {come}", bool(dati) and celle(dati) == CORSI, celle(dati) if dati else detto)

# ------------------------------------------------------------------ gli a capo scritti con la barra e la enne (26/12/2026, dentro a una lettera vera)
import carte_finte as CF  # noqa: E402

for scritto, giusto in (("Via delle Botteghe \\n\\nOggetto: disdetta", "Via delle Botteghe\n\nOggetto: disdetta"), ("Cordiali saluti,\\nEttore Salvi", "Cordiali saluti,\nEttore Salvi"), ("Gentile signora,\\nle scrivo per la caldaia.", "Gentile signora,\nle scrivo per la caldaia."),
                        ("Dear Verdolini Gym,\\r\\nplease cancel my membership.", "Dear Verdolini Gym,\nplease cancel my membership."), ("latte\\npane\\nuova", "latte\npane\nuova"), ("Ingredienti:\\n- farina\\n- uova\\n\\n\\n\\nImpasta.", "Ingredienti:\n- farina\n- uova\n\nImpasta."),
                        ("Primo giorno\\n10:00 museo", "Primo giorno\n10:00 museo"), ("Turni:\n1. Marta\\n2. Denis", "Turni:\n1. Marta\n2. Denis"), ("Fatto.\\n", "Fatto.\n"), ("una riga \\n un'altra", "una riga\nun'altra"), ("Sul Desktop\\nCordiali saluti", "Sul Desktop\nCordiali saluti"),
                        ("Marta Verdolini\\nVia Lunga 4\\n04100 Latina", "Marta Verdolini\nVia Lunga 4\n04100 Latina")):
    chk(f"a capo veri: {scritto[:30]!r}", T.a_capo_veri(scritto) == giusto and T.a_capo_veri(giusto) == giusto, T.a_capo_veri(scritto))
for com_e in ("C:\\nuova\\note.txt", "Salvalo in C:\\Users\\Marta\\nuova cartella.\\nGrazie", "\\\\server\\nuova\\Nota", "Documenti\\nuova e Desktop\\nuovo", "cartella\\nome.txt", "print(\"ciao\\n\")", "testo.split('\\n')", "x \\neq y, e poi \\frac{1}{2}\\nFine",
              "scrivi `\\n` per andare a capo", "un testo\nnormale", "", None, 7, ["a\\nB"], "a\\nb"):
    chk(f"resta com'e': {str(com_e)[:30]!r}", T.a_capo_veri(com_e) == com_e, T.a_capo_veri(com_e))
A = {"formato": "word", "titolo": "Lettera\\nper noi", "sezioni": [{"titolo": "Uno\\nDue", "testo": "Ciao,\\nMarta"}]}
chk("in un documento: il testo con gli a capo, i titoli su una riga", T.a_capo({}, A)[0] == {"formato": "word", "titolo": "Lettera per noi", "sezioni": [{"titolo": "Uno Due", "testo": "Ciao,\nMarta"}]} and T.a_capo({}, A)[1:] == ("", ""), T.a_capo({}, A))
for file, testo, giusto in (("Desktop/note.txt", "Ciao,\\nMarta", "Ciao,\nMarta"), ("ricetta.md", "Farina.\\nUova.", "Farina.\nUova."), ("appunti", "Ciao,\\nMarta", "Ciao,\nMarta"), (["lista.txt"], "latte\\npane\\nuova", "latte\npane\nuova"), ("programma.py", "Ciao,\\nMarta", "Ciao,\\nMarta"),
                            ("pagina.html", "Ciao,\\nMarta", "Ciao,\\nMarta"), ("impegno.ics", "Ciao,\\nMarta", "Ciao,\\nMarta"), ("avvia.bat", "echo.\\nPause", "echo.\\nPause")):
    a = {"azione": "scrivi", "file": file, "testo": testo}
    chk(f"in un file: {file}", T.a_capo({}, a)[0] == {**a, "testo": giusto}, T.a_capo({}, a))
detto, dati = chiama({"formato": "excel", "titolo": "Preventivi", "sezioni": [{"titolo": "", "testo": "Ditta;Prezzo\\nPontelungo;1.551,00\\nVerdalba;1.780,00"}]})
chk("una tabella scritta tutta su una riga", celle(dati) == [["Ditta", "Prezzo"], ["Pontelungo", 1551], ["Verdalba", 1780]], celle(dati) if dati else detto)
detto, dati = chiama(CF.LETTERA_AMBRA)
righe_ = [p.text for p in docx.Document(io.BytesIO(dati)).paragraphs if p.text.strip()]
chk("la lettera vera: ogni riga al suo posto, e in cima non c'e' il titolo", righe_[:3] == ["Ettore Salvi", "Oggetto: Accettazione preventivo n. 2231 – Portoncino blindato", "Spett.le Serramenti Pontelungo"] and righe_[-1] == "Ettore Salvi" and "\\n" not in "".join(righe_), righe_)
import time  # noqa: E402

for storto in ("\\n" * 40_000, "a\\n" * 40_000, " \\n " * 30_000, "\\" * 90_000, "C:\\" * 30_000, "x" * 190_000 + "\\nB", " " * 150_000 + "\\n"):
    prima = time.time()
    T.a_capo({}, {"testo": storto, "sezioni": [{"testo": storto}]})
    chk(f"testo enorme {storto[:6]!r}", time.time() - prima < 1.5, time.time() - prima)

# ------------------------------------------------------------------ un comando finito nel testo della lettera (26/12/2026)
UNA = [{"titolo": "Oggetto", "testo": "Il corso va rifatto entro marzo.\nNadia Ferri"}]
PER = {"user_message": "Scrivimi una lettera in Word per il centro, coi corsi da rifare"}
word = lambda testo: {"formato": "word", "titolo": "Lettera", "sezioni": [{"titolo": "", "testo": testo}]}  # noqa: E731
for come, testo in (("un elenco", '[{"titolo": "Oggetto", "testo": "Il corso va rifatto entro marzo.\\nNadia Ferri"}]'), ("una parte sola", '{"titolo": "Oggetto", "testo": "Il corso va rifatto entro marzo.\\nNadia Ferri"}'),
                    ("senza la parentesi in fondo", '[{"titolo": "Oggetto", "testo": "Il corso va rifatto entro marzo.\\nNadia Ferri"}'), ("con gli a capo veri", '[{"titolo": "Oggetto", "testo": "Il corso va rifatto entro marzo.\nNadia Ferri"}]'),
                    ("in un riquadro", '```json\n[{"titolo": "Oggetto", "testo": "Il corso va rifatto entro marzo.\\nNadia Ferri"}]\n```'), ("il comando intero", 'crea_file({"formato": "word", "titolo": "Lettera", "sezioni": [{"titolo": "Oggetto", "testo": "Il corso va rifatto entro marzo.\\nNadia Ferri"}]})'),
                    ("con le sezioni dentro", '{"sezioni": [{"titolo": "Oggetto", "testo": "Il corso va rifatto entro marzo.\\nNadia Ferri"}]}'), ("in inglese", '[{"title": "Oggetto", "content": "Il corso va rifatto entro marzo.\\nNadia Ferri"}]'),
                    ("con gli apici", "[{'titolo': 'Oggetto', 'testo': 'Il corso va rifatto entro marzo.\\nNadia Ferri'}]"), ("il testo prima del titolo no, due voci", '[{"titolo": "Oggetto",\n  "testo": "Il corso va rifatto entro marzo.\\nNadia Ferri"}]')):
    avuto = T.senza_comandi(dict(PER), word(testo))
    chk(f"un comando nel testo: {come}", avuto == ({**word(testo), "sezioni": UNA}, "", ""), avuto)
avuto = T.senza_comandi(dict(PER), word('[{"titolo": "Oggetto", "testo": "Il corso "antincendio" va rifatto.\\nNadia Ferri"}, {"titolo": "", "testo": "Grazie, "a presto"."}]'))
chk("le virgolette dentro alle virgolette, in due parti", avuto[0]["sezioni"] == [{"titolo": "Oggetto", "testo": 'Il corso "antincendio" va rifatto.\nNadia Ferri'}, {"titolo": "", "testo": 'Grazie, "a presto".'}], avuto)
for come, testo in (("tagliato", '[{"titolo": "Oggetto", "testo": "Il corso va rif'), ("tagliato dopo le virgolette", '[{"titolo": "Oggetto", "testo": "Il corso "antincendio" va'), ("con altro dentro", '[{"titolo": "Oggetto", "testo": "Il "corso" va", "voci": ["a", "b"]}]')):
    s = dict(PER)
    no, dopo = T.senza_comandi(s, word(testo)), T.senza_comandi(s, word(testo))
    chk(f"un comando che non si legge, {come}: una volta si chiede", no[2].startswith("NON CREATO ANCORA") and "«sezioni» fatto cosi'" in no[2] and not dopo[2] and dopo[0]["sezioni"][0]["titolo"] == "Oggetto" and "[{" not in str(dopo[0]["sezioni"][0]["testo"]), (no[2], dopo))
for che, chiesto, a in (("una lettera normale", PER["user_message"], word("Gentile centro,\nvi scrivo per i corsi.")), ("comincia con una parentesi", PER["user_message"], word("[Da firmare] Gentile centro, vi scrivo.")), ("un posto da riempire", PER["user_message"], word("{nome}, ti aspettiamo sabato")),
                        ("ha chiesto un esempio di json", "Scrivimi in Word un esempio di JSON con titolo e testo", word('[{"titolo": "Uno", "testo": "Due"}]')), ("e' una guida per programmatori", "Preparami la guida in Word della nostra API", word('{"titolo": "Uno", "testo": "Due"}')),
                        ("il comando sta in mezzo", PER["user_message"], word('Ciao, ecco: [{"titolo": "Uno", "testo": "Due"}]')), ("altre parole", PER["user_message"], word('{"latte": 2, "pane": 1}')), ("solo virgolette", PER["user_message"], word('"Il corso va rifatto", ha detto.')),
                        ("nessun testo", PER["user_message"], {"formato": "word", "titolo": "Lettera"}), ("un file di dati", PER["user_message"], {"azione": "scrivi", "file": "dati.json", "sezioni": [{"testo": '{"titolo": "Uno", "testo": "Due"}'}]}), ("parti storte", PER["user_message"], {"sezioni": [None, 3, ["x"], {}]}),
                        ("un foglio", PER["user_message"], {"formato": "excel", "sezioni": [{"testo": "Ditta;Prezzo\nVerdalba;12"}]})):
    chk(f"non e' un comando: {che}", T.senza_comandi({"user_message": chiesto}, a) == (a, "", ""), T.senza_comandi({"user_message": chiesto}, a))
detto, dati = chiama(word('[{"titolo": "Oggetto", "testo": "Il corso "antincendio" va rifatto.\\nNadia Ferri"}]'))
chk("nel Word si legge la lettera, non il comando", "antincendio" in "".join(p.text for p in docx.Document(io.BytesIO(dati)).paragraphs) and "[{" not in "".join(p.text for p in docx.Document(io.BytesIO(dati)).paragraphs), detto)
avuto = T.senza_comandi({"user_message": "Apri il programma della posta, e fammi una lettera in Word col codice fiscale di Marta e due righe sulle api del nonno"}, word('[{"titolo": "Uno", "testo": "Due"}]'))
chk("«il programma della posta», «il codice fiscale» e «le api» non sono codice", avuto[0]["sezioni"] == [{"titolo": "Uno", "testo": "Due"}], avuto)
for storto in ('[{"testo": "' * 8000, '[{"testo": "' + "a" * 150_000, '{"testo":' + " " * 100_000 + '"', '[{"testo": "' + '", "' * 30_000, "[{" * 50_000, '[{"titolo": "' + "\\n" * 50_000 + '"}]'):
    prima = time.time()
    T.senza_comandi(dict(PER), word(storto)), T.senza_comandi({**PER, "comando_nel_testo": True}, word(storto))
    chk(f"comando enorme {storto[:14]!r}", time.time() - prima < 1.5, time.time() - prima)

# ------------------------------------------------------------------ niente si rompe, qualunque cosa arrivi
for strano in (None, "", 0, 7, True, [], [[]], [None], [1, 2], {}, {"a": None}, [{}], [{"righe": None}], [{"righe": [None, [], ["a"]]}], {"righe": {"a": [1], "b": 2}}, "a" * 50_000, ",\n" * 3000, "|" * 4000, {"x": {"y": [{"z": [1]}]}}):
    try:
        T.fogli(strano), T.parti(strano), T.righe(strano), T.dalle_parti(strano), T.sistemati({"formato": "excel", "dati": strano, "boh": strano}, True), T.sistemati({"contenuto": strano}, False)
        documenti._fogli(strano), documenti._sezioni(strano)
    except Exception as exc:  # noqa: BLE001
        chk(f"regge {str(strano)[:40]!r}", False, repr(exc))

# ---- un Excel chiesto con una sezione per colonna, e le colonne lunghe diverse; o un elenco rimasto a meta' (un'AI vera, 26/12/2026)
A_COLONNE = {"formato": "excel", "titolo": "Attestati scadenze", "sezioni": [{"titolo": "Persona", "testo": "Marco Bruni\nDenis Galli\nMichela Bruni\nTeresa Orsini"}, {"titolo": "Corso", "testo": "uso del carrello elevatore\nantincendio\nlavori in quota\nprimo soccorso\nprimo soccorso"},
                                                                         {"titolo": "Scadenza", "testo": "06/11/2026\n12/02/2027\n18/03/2027"}]}
A_META = {"formato": "excel", "titolo": "Attestati sicurezza operai", "sezioni": "[{\"titolo\": \"Persona\", \"testo\": \"Marco Bruni\\\nDenis Galli\\\nMichela Bruni\"}, {\"titolo\": \"Corso\", \"testo\": \"antincendio\\\nlavori in quota\"}, {\"titolo\": \"Scadenza\", \"testo\": \"20 maggio 2028\"}"}
chk("colonne lunghe diverse, dai documenti letti: non nasce, e si dice quanto e' lunga ognuna", "NON CREATO" in T.colonne_storte(A_COLONNE, True) and "«Persona» 4, «Corso» 5, «Scadenza» 3" in T.colonne_storte(A_COLONNE, True) and "«fogli»" in T.colonne_storte(A_COLONNE, True), T.colonne_storte(A_COLONNE, True))
chk("un elenco rimasto a meta': non nasce, nemmeno senza documenti", all("arrivato rotto" in T.colonne_storte(A_META, d) for d in (True, False)), T.colonne_storte(A_META, False))
for nome, a, dai in (("senza documenti letti, una sezione per gruppo", {"formato": "excel", "titolo": "Spesa", "sezioni": [{"titolo": "Frutta", "testo": "mele\npere"}, {"titolo": "Verdura", "testo": "insalata\npomodori\nzucchine"}]}, False),
                     ("colonne lunghe uguali", {"formato": "excel", "titolo": "Pari", "sezioni": [{"titolo": "Persona", "testo": "Marco Bruni\nDenis Galli"}, {"titolo": "Corso", "testo": "antincendio\nprimo soccorso"}]}, True),
                     ("ci sono i fogli", {**A_COLONNE, "fogli": [{"nome": "x", "righe": [["Persona", "Corso"], ["Marco Bruni", "antincendio"]]}]}, True), ("una tabella scritta come testo", {"formato": "excel", "titolo": "P", "sezioni": [{"titolo": "", "testo": "Ditta;Prezzo\nPontelungo;1.551,00"}]}, True),
                     ("sezioni senza titolo", {"formato": "excel", "titolo": "P", "sezioni": [{"titolo": "", "testo": "uno\ndue"}, {"titolo": "", "testo": "tre"}]}, True), ("un testo che parla di parentesi", {"formato": "excel", "titolo": "P", "sezioni": "[nota] il titolo: da decidere"}, True),
                     ("niente", {"formato": "excel", "titolo": "P"}, True), ("argomenti storti", None, True)):
    chk(f"zitto: {nome}", T.colonne_storte(a, dai) == "", T.colonne_storte(a, dai))
stato = {"messages": [], "username": "prova.tabelle", "prefs": {}, "user_message": CF.ATTESTATI_CHIESTO, "media": [], "passi": [], "fonti": [], "nomi_attivi": {"crea_file"}, "documenti_letti": CF.lette(CF.ATTESTATI, "Attestati")}
for a in (A_META, A_COLONNE):   # l'elenco a meta' lo strumento lo riapre da solo: restano le colonne lunghe diverse
    asyncio.run(ai_router._esegui_chiamata(stato, {"id": "c1", "function": {"name": "crea_file", "arguments": json.dumps(a)}}))
    chk(f"dallo strumento, coi documenti letti: «{a['titolo']}» non nasce con una colonna sola", "NON CREATO: hai scritto una sezione per colonna" in stato["messages"][-1]["content"] and not stato["media"], stato["messages"][-1]["content"])
detto, dati = chiama(A_COLONNE)
chk("dallo strumento, senza documenti letti: nasce come prima", "creato" in detto and bool(dati), detto)
# ---- le parti di un documento spedite come un testo solo, e tagliate in fondo (AI vera, 27/12/2026: la lettera nasceva con dentro parentesi e virgolette)
PARTI = [{"titolo": "Oggetto", "testo": "Richiesta di rifare i corsi"}, {"titolo": "", "testo": "Gentile Centro,\nvi scrivo per i corsi.\n\nCordiali saluti"}]
INTERO = json.dumps(PARTI, ensure_ascii=False)
for che, testo in (("intero", INTERO), ("senza la «]» in fondo", INTERO[:-1]), ("senza «}]»", INTERO[:-2]), ("tagliato dentro a una frase", INTERO[:-12]), ("con uno spazio in fondo", INTERO[:-1] + " \n")):
    p = T.parti(testo)
    chk(f"le parti in un testo solo, {che}: tornano le parti", len(p) == 2 and p[0] == PARTI[0] and p[1]["testo"].startswith("Gentile Centro,\nvi scrivo") and "{" not in p[1]["testo"] and '"' not in p[1]["testo"], p)
for testo in ("[Nome] ti scrivo per la riunione", "{non e' un elenco", "[1, 2, 3", '["a", "b"', "[", "{", "[{", '[{"titolo"', "[] ", '{"a": ' * 3000, "[" * 50000):
    chk(f"«{testo[:30]}»: resta un testo", T.parti(testo) == [{"titolo": "", "testo": T._a_parole(testo)}], T.parti(testo)[:1])

# ---- poche parole scritte in fila: le voci di un elenco o i nomi delle colonne? Prese sempre per nomi, in un Excel la lista degli invitati non nasceva piu' e in un Word finiva su una riga sola (27/12/2026)
INVITATI, SPESA = ["Anna", "Marco", "Luca", "Sara"], ["Pane", "Latte", "Uova", "Burro"]
A_UNA_A_UNA = lambda voci: [[v] for v in voci]  # noqa: E731
chk("in fila, se non si dice altro: una riga sola, come prima", T.righe(INVITATI) == [INVITATI] and T.fogli([{"nome": "x", "righe": SPESA}])[0]["righe"] == [SPESA], T.righe(INVITATI))
chk("una voce per riga, quando lo si chiede", T.righe(INVITATI, False) == A_UNA_A_UNA(INVITATI) and T.fogli([{"nome": "x", "righe": SPESA}], False)[0]["righe"] == A_UNA_A_UNA(SPESA) and T.righe({"righe": SPESA}, False) == A_UNA_A_UNA(SPESA), T.righe(INVITATI, False))
for dato in (GIUSTA, CSV, SCHEDE, ["Nome;Prezzo", "Pane;2"], ["Pane", "Latte 2 litri"], {"data": ["14/12", "15/12"], "negozio": ["Vivaio", "Libreria"]}, [{"nome": "x", "righe": GIUSTA}], "Pane", [], None):
    chk(f"le righe vere sono le stesse con le due letture: {str(dato)[:40]}", T.righe(dato, True) == T.righe(dato, False) and T.fogli(dato, True) == T.fogli(dato, False), (T.righe(dato, True), T.righe(dato, False)))
chk("il nome della colonna a parte, e sotto le voci in fila: una per riga", T.fogli([{"nome": "x", "colonne": ["Invitati"], "righe": INVITATI}])[0]["righe"] == [["Invitati"], *A_UNA_A_UNA(INVITATI)]
    and T.fogli([{"nome": "x", "intestazione": "Invitati", "dati": INVITATI}])[0]["righe"] == [["Invitati"], *A_UNA_A_UNA(INVITATI)], T.fogli([{"nome": "x", "colonne": ["Invitati"], "righe": INVITATI}]))
chk("tre nomi di colonne a parte, e tre parole in fila: e' la riga dei dati, come prima", T.fogli([{"nome": "x", "colonne": ["Chi", "Dove", "Paese"], "righe": ["Anna", "Rossi", "Roma"]}])[0]["righe"] == [["Chi", "Dove", "Paese"], ["Anna", "Rossi", "Roma"]])
chk("sistemati: in un Excel in fila, se non gli si dice una per riga", T.sistemati({"formato": "excel", "titolo": "S", "righe": SPESA}, True)["fogli"][0]["righe"] == [SPESA] and T.sistemati({"formato": "excel", "titolo": "S", "righe": SPESA}, True, False)["fogli"][0]["righe"] == A_UNA_A_UNA(SPESA))
chk("sistemati: in un Word una per riga", T.sistemati({"formato": "word", "titolo": "S", "colonne": ["Cosa", "Quanto", "Dove"], "tabella": SPESA}, False)["tabella"] == [["Cosa", "Quanto", "Dove"], *A_UNA_A_UNA(SPESA)])
CENA, LISTA = "Fammi un foglio Excel sul desktop con gli invitati alla cena: Anna, Marco, Luca e Sara.", "Fammi un foglio Excel sul desktop con la lista della spesa: pane, latte, uova, burro."
for voci, chiesto in ((INVITATI, CENA), (SPESA, LISTA), (["Cosa comprare", *SPESA], LISTA), (["Anna", "Marco"], "mettimi in un Excel Anna e Marco"), (SPESA, "Un foglio con la spesa:\n- pane\n- latte\n- uova\n- burro"), (["Chi viene", *INVITATI], CENA),
                      (["Nome", "Anna", "Marco", "Luca"], "un foglio con Anna, Marco e Luca"), (SPESA, "an Excel sheet with: Pane, Latte, Uova, and Burro")):
    chk(f"le ha gia' dette, una dopo l'altra: {voci[:3]} <- {chiesto[:50]!r}", T.gia_dette(voci, chiesto))
for voci, chiesto in ((["Ditta", "Prezzo"], "fammi un foglio Excel con la ditta e il prezzo: Serramenti Pontelungo 1551 euro, Infissi Verdalba 1780 euro."), (["Ditta", "Prezzo finito", "Valido fino"], CF.PORTONCINO),
                      (["Nome", "Cognome", "Telefono"], "Fammi un Excel con nome, cognome e telefono"), (["Data", "Negozio", "Importo"], "un foglio per segnare data, negozio, importo"), (["Name", "Price"], "a sheet with name and price"),
                      (["Persona", "Corso", "Scadenza", "Note"], "un foglio con persona, corso, scadenza, note"), (SPESA, "Fammi un Excel con le colonne pane, latte, uova, burro"), (SPESA, "Fammi un Excel con la spesa della settimana"),
                      (SPESA, "Ho finito il pane. Latte e uova li prende Sara, il burro no"), (SPESA, "burro, uova, latte, pane"), (["Anna", "Marco"], "Annalisa e Marcolino"), (["Anna", "Marco"], "Anna Marco"), (INVITATI, ""), (INVITATI, None),
                      (None, CENA), (["Anna"], "Anna"), ([1, 2], "1, 2"), (["a"] * 13, ", ".join(["a"] * 13)), (["Anna", ""], "Anna, "), (["Anna", "x" * 41], "Anna, " + "x" * 41)):
    chk(f"non si sa, e allora no: {str(voci)[:40]} <- {str(chiesto)[:50]!r}", not T.gia_dette(voci, chiesto))
for storto in ("a, " * 20_000, "a e " * 20_000, "a" + " " * 60_000 + "a", "a\n- " * 20_000, "a," * 30_000, ("Anna, Marco, Luca e " * 3000)):
    prima = time.time()
    T.gia_dette(["a"] * 12, storto), T.gia_dette(INVITATI, storto), T.gia_dette(["a", "b"], storto)
    chk(f"richiesta enorme {storto[:12]!r}", time.time() - prima < 1.5, time.time() - prima)

IN_FILA = lambda voci, **altro: {"formato": "excel", "titolo": "Elenco", "fogli": [{"nome": "Elenco", "righe": voci}], **altro}  # noqa: E731
s = {}
nuovi, no = documenti.elenco_o_nomi(s, T.sistemati(IN_FILA(INVITATI), True), IN_FILA(INVITATI), CENA)
chk("le voci dette dall'utente: subito una per riga, senza fermarsi", no == "" and nuovi["fogli"] == [{"nome": "Elenco", "righe": A_UNA_A_UNA(INVITATI)}] and not documenti.solo_i_nomi(nuovi) and not s, (nuovi, no, s))
s, a = {}, IN_FILA(["Bucato", "Palestra"], cartella="Documenti/Portoncino")
stessi, no = documenti.elenco_o_nomi(s, T.sistemati(a, True), a, "fammi un foglio Excel con le cose da fare")
chk("non si capisce: una volta si chiede, con le due chiamate gia' scritte", stessi == T.sistemati(a, True) and no.startswith("NON CREATO ANCORA: «Bucato», «Palestra»") and "servono le righe" in no and '"righe": [["Bucato", "Palestra"], ["…", "…"]]' in no
    and '"righe": [["Bucato"], ["Palestra"]]' in no and "ripeti la stessa chiamata: questa volta passa" in no and not set(no) & set("àèéìòù"), no)
nuovi, no = documenti.elenco_o_nomi(s, T.sistemati(a, True), a, "fammi un foglio Excel con le cose da fare")
chk("la stessa chiamata rifatta passa, una voce per riga, e il resto resta com'era", no == "" and nuovi["fogli"][0]["righe"] == [["Bucato"], ["Palestra"]] and nuovi["cartella"] == "Documenti/Portoncino" and nuovi["titolo"] == "Elenco", (nuovi, no))
s, a = {}, IN_FILA(["Ditta", "Prezzo"])
for volta in (1, 2):
    stessi, no = documenti.elenco_o_nomi(s, T.sistemati(a, True), a, "fammi un foglio Excel con la ditta e il prezzo")
    chk(f"«ditta» e «prezzo» sono colonne: nemmeno rifatta uguale diventa un elenco ({volta})", documenti.solo_i_nomi(stessi), (stessi, no))
s = {"in_fila_detto": [[["Bucato"], ["Palestra"]]]}
chk("il permesso vale per la chiamata fermata, non per un'altra lista", documenti.elenco_o_nomi(s, T.sistemati(IN_FILA(["Quarzo", "Mirto"]), True), IN_FILA(["Quarzo", "Mirto"]), "fammi un foglio")[1].startswith("NON CREATO ANCORA"))
for chiesto, voci in (("Fammi un Excel con squadra, vittorie e sconfitte: Verdalba 7 e 2, Pontelungo 5 e 4.", ["Squadra", "Vittorie", "Sconfitte"]), ("Un Excel con alunno, classe e voto: Bianchi 3A 7, Verdi 3B 8.", ["Alunno", "Classe", "Voto"]),
                      ("Prepara un Excel con paziente, terapia e dosaggio.", ["Paziente", "Terapia", "Dosaggio"]), ("Fammi un Excel con le colonne: taglia, colore e materiale.", ["Taglia", "Colore", "Materiale"])):
    chk(f"sono colonne, non voci: {chiesto[:60]}", not T.gia_dette(voci, chiesto))
for chiesto in ("Fammi un Excel con gli invitati alla cena: Anna, Marco, Luca e Sara, e accanto lascia una colonna vuota per segnare chi viene.", "Un Excel con due fogli: gli invitati (Anna, Marco, Luca e Sara) e la spesa."):
    chk(f"in ogni foglio una voce per riga: {chiesto[:60]}", T.elenchi_in_fila(IN_FILA(INVITATI), chiesto)["fogli"][0]["righe"] == A_UNA_A_UNA(INVITATI))
for nome, a in (("sotto «tabella»", {"formato": "excel", "titolo": "Spesa", "tabella": SPESA}), ("sotto un altro nome", {"formato": "excel", "titolo": "Spesa", "righe": SPESA}), ("al posto dei fogli", {"formato": "excel", "titolo": "Spesa", "fogli": SPESA})):
    nuovi, no = documenti.elenco_o_nomi({}, T.sistemati(a, True), a, LISTA)
    chk(f"le voci in fila {nome}: una per riga", no == "" and [f["righe"] for f in nuovi["fogli"]] == [A_UNA_A_UNA(SPESA)] and not nuovi.get("tabella"), (nuovi, no))
for nome, a in (("la riga dei nomi scritta come riga", {"formato": "excel", "titolo": "P", "tabella": [["Ditta", "Prezzo finito"]]}), ("la riga dei nomi nei fogli", IN_FILA([["Anna", "Marco", "Luca"]])), ("una parola sola", IN_FILA([["Anna"]]))):
    s = {}
    chk(f"non tocca: {nome}", documenti.elenco_o_nomi(s, T.sistemati(a, True), a, CENA) == (T.sistemati(a, True), "") and not s and documenti.solo_i_nomi(T.sistemati(a, True)), documenti.elenco_o_nomi({}, T.sistemati(a, True), a, CENA))
s, a = {}, {"formato": "excel", "titolo": "Due", "fogli": [{"nome": "Uno", "righe": ["Anna", "Marco"]}, {"nome": "Due", "righe": ["Pane", "Latte"]}]}
no, poi = documenti.elenco_o_nomi(s, T.sistemati(a, True), a, "fammi un Excel")[1], documenti.elenco_o_nomi(s, T.sistemati(a, True), a, "fammi un Excel")
chk("due fogli di parole in fila: si chiede una volta, poi una voce per riga in tutti e due", no.startswith("NON CREATO ANCORA") and "questa volta passa" in no and poi[1] == "" and [f["righe"] for f in poi[0]["fogli"]] == [[["Anna"], ["Marco"]], [["Pane"], ["Latte"]]], (no, poi))


def due_volte(chiesto: str, *chiamate: dict) -> list[tuple[str, list]]:
    """Lo strumento chiamato piu' volte nella stessa risposta: (che cosa si sente dire l'AI, le caselle del foglio nato) per ogni chiamata."""
    stato, fuori = {"messages": [], "username": "prova.tabelle", "prefs": {}, "user_message": chiesto, "media": [], "passi": [], "fonti": [], "nomi_attivi": {"crea_file"}}, []
    for a in chiamate:
        quanti = len(stato["media"])
        asyncio.run(ai_router._esegui_chiamata(stato, {"id": "c1", "function": {"name": "crea_file", "arguments": json.dumps(a)}}))
        fuori.append((stato["messages"][-1]["content"], celle(media.ottieni_media(stato["media"][-1].rsplit("/", 1)[-1])[1]) if len(stato["media"]) > quanti else []))
    return fuori


for nome, chiesto, a, attese in (("gli invitati", CENA, IN_FILA(INVITATI), INVITATI), ("la spesa, sotto «tabella»", LISTA, {"formato": "excel", "titolo": "Spesa", "tabella": SPESA}, SPESA), ("la spesa col titolo sopra", LISTA, IN_FILA(["Cosa comprare", *SPESA]), ["Cosa comprare", *SPESA])):
    (detto, nato), = due_volte(chiesto, a)
    chk(f"dallo strumento, {nome}: il foglio nasce subito, una voce per riga", "Foglio Excel creato" in detto and nato == A_UNA_A_UNA(attese), (detto, nato))
(detto, nato), (poi, rinato) = due_volte("Fammi un foglio Excel con la spesa della settimana", IN_FILA(SPESA), IN_FILA(SPESA))
chk("dallo strumento, voci che non ha detto lui: la prima volta non nasce, e le due chiamate sono gia' scritte", detto.startswith("NON CREATO ANCORA") and nato == [] and '[["Pane"], ["Latte"], ["Uova"], ["Burro"]]' in detto and "Vivaio" not in detto, detto)
chk("dallo strumento: la stessa chiamata rifatta passa, e non e' «uguale a prima»", "Foglio Excel creato" in poi and rinato == A_UNA_A_UNA(SPESA) and "Uguale a prima" not in poi, (poi, rinato))
(detto, nato), (poi, rinato) = due_volte(CF.PORTONCINO, {"formato": "excel", "titolo": "Preventivi", "tabella": ["Ditta", "Prezzo finito", "Valido fino"]},
                                         {"formato": "excel", "titolo": "Preventivi", "fogli": [{"nome": "Preventivi", "righe": [["Ditta", "Prezzo finito", "Valido fino"], ["Serramenti Pontelungo", "1.551,00", "31/03/2027"]]}]})
chk("dallo strumento, i nomi delle colonne in fila: non nasce un foglio con una colonna sola", detto.startswith("NON CREATO") and "servono le righe" in detto and nato == [], detto)
chk("dallo strumento: rifatto con le righe nasce con tre colonne", "Foglio Excel creato" in poi and [r[0] for r in rinato] == ["Ditta", "Serramenti Pontelungo"] and len(rinato[0]) == 3, (poi, rinato))
(detto, nato), (poi, rinato) = due_volte(CENA, {"formato": "excel", "titolo": "P", "tabella": [["Ditta", "Prezzo finito"]]}, {"formato": "excel", "titolo": "P", "tabella": [["Ditta", "Prezzo finito"]]})
chk("dallo strumento, la riga dei nomi scritta come riga e sotto niente: non nasce nemmeno rifatta, come prima", all(d.startswith("NON CREATO: ci sono i nomi delle colonne e sotto nessuna riga") for d in (detto, poi)) and nato == rinato == [], (detto, poi))
(detto, nato), = due_volte("Fammi un foglio vuoto con le colonne data, negozio e importo: lo compilo io", {"formato": "excel", "titolo": "Spese", "tabella": ["Data", "Negozio", "Importo"]})
chk("dallo strumento, un foglio vuoto chiesto da lui: nasce con le sue tre colonne, come prima", "Foglio Excel creato" in detto and nato == [["Data", "Negozio", "Importo"]], (detto, nato))
# ---- una casella alla volta (27/12/2026, con un'AI vera: nel foglio c'erano le colonne «colonna» e «valore»)
FILA = [{"colonna": c, "valore": v} for r in (("Ada Neri", "nuoto", "03/05/2027"), ("Ugo Bini", "vela", "")) for c, v in zip(("Persona", "Corso", "Scadenza"), r) if v]
GIUSTA = [["Persona", "Corso", "Scadenza"], ["Ada Neri", "nuoto", "03/05/2027"], ["Ugo Bini", "vela", ""]]
chk("le caselle in fila tornano righe", T.righe(FILA) == GIUSTA and T.fogli([{"nome": "F", "righe": FILA}]) == [{"nome": "F", "righe": GIUSTA}] and T.fogli(FILA)[0]["righe"] == GIUSTA, (T.righe(FILA), T.fogli(FILA)))
chk("anche una lista di caselle per ogni riga", T.righe([FILA[:3], FILA[3:]]) == GIUSTA, T.righe([FILA[:3], FILA[3:]]))
chk("un giro solo resta una tabella di due colonne", T.righe([{"Campo": "Nome", "Valore": "Ada"}, {"Campo": "Nata", "Valore": "1980"}]) == [["Campo", "Valore"], ["Nome", "Ada"], ["Nata", "1980"]])
chk("nomi ripetuti a caso: resta com'era", T.righe([{"campo": x, "valore": 1} for x in ("a", "a", "a")]) == [["campo", "valore"], ["a", 1], ["a", 1], ["a", 1]])
# cinque cani, ognuno in una parte con le voci in fila: nel foglio non c'era piu' scritto di chi fosse il peso (AI vera, 27/12/2026)
CANI = (("Argo", "Peso: 34 kg. Gatti: No, li rincorre."), ("Birba", "Peso: 8 kg. Gatti: Sì, è cresciuta con due gatti."), ("Luna", "Peso: 19,5 kg. Gatti: Non lo sappiamo: non l'abbiamo ancora provata."))
VOLUTE = [["Voce", "Peso", "Gatti"], ["Argo", "34 kg", "No, li rincorre"], ["Birba", "8 kg", "Sì, è cresciuta con due gatti"], ["Luna", "19,5 kg", "Non lo sappiamo: non l'abbiamo ancora provata"]]
chk("un cane per parte con le voci in fila: una riga per cane, col suo nome", T.dalle_parti(_sezioni(*CANI))[0]["righe"] == VOLUTE, T.dalle_parti(_sezioni(*CANI)))
chk("anche con una presentazione prima", T.dalle_parti(_sezioni(("Cani al canile", "Dati richiesti: peso attuale e compatibilità coi gatti"), *CANI))[0]["righe"] == VOLUTE, T.dalle_parti(_sezioni(("Cani al canile", "Dati richiesti: peso"), *CANI)))
chk("se prima delle voci c'e' una frase non si perde", T._voci_in_fila(_sezioni(("Argo", "Buono. Peso: 34 kg. Gatti: no."), ("Birba", "Peso: 8 kg. Gatti: si'."))) == [])
chk("voci diverse in ogni parte: resta com'era", T._voci_in_fila(_sezioni(("Argo", "Peso: 34 kg. Gatti: no."), ("Birba", "Colore: nero. Casa: Latina."))) == [])
# «tabella» coi titoli, e «fogli» con le righe senza (AI vera, 27/12/2026)
T_ = lambda testa, *righe: T.sistemati({"formato": "excel", "titolo": "Preventivi", "sezioni": [], "tabella": testa, "fogli": [{"nome": "Foglio1", "righe": [list(r) for r in righe]}]}, True)["fogli"][0]["righe"]  # noqa: E731
chk("i titoli scritti a parte vanno in cima al foglio", T_(["Ditta", "Prezzo"], ("Pontelungo", "1551.0"), ("Tre Querce", "1859.0"))[0] == ["Ditta", "Prezzo"])
chk("se la testata c'e' gia' non se ne mette un'altra", T_(["Ditta", "Prezzo"], ("ditta", "prezzo"), ("Tre Querce", "1859.0"))[0] == ["ditta", "prezzo"])
chk("se le colonne non tornano resta com'e'", len(T_(["Ditta", "Prezzo", "Scade"], ("Pontelungo", "1551.0"))) == 1)
# ---- una tabella dentro a un capitolo: nel Word e nel PDF si vedevano le barrette (2/1/2027)
CAPITOLI = [{"titolo": "Classifica", "testo": "Ecco com'è andata:\n| Nome | Punti |\n| --- | ---: |\n| **Ada** | 3 |\n| Ugo | 1.250,50 |\nBrava Ada!"}, {"titolo": "Turni", "righe": [["Giorno", "Chi"], ["lunedì", "Ada"]]}, {"titolo": "Note", "testo": "Il prezzo è 3 | 4, a scelta.\n| una riga sola |"}]
_ext, grezzo, _tipo = documenti.crea("word", "Gara", sezioni=CAPITOLI)
d = docx.Document(io.BytesIO(grezzo))
chk("nel Word due tabelle vere, al loro posto", [[[c.text for c in r.cells] for r in t.rows] for t in d.tables] == [[["Nome", "Punti"], ["Ada", "3"], ["Ugo", "1.250,50"]], [["Giorno", "Chi"], ["lunedì", "Ada"]]], [[[c.text for c in r.cells] for r in t.rows] for t in d.tables])
corpo = [x.tag.rsplit("}", 1)[1] for x in d.element.body]
chk("fra il testo di prima e quello di dopo", corpo.index("tbl") > 1 and "Brava Ada!" in [p.text for p in d.paragraphs] and not any("|" in p.text and "a scelta" not in p.text and "una riga" not in p.text for p in d.paragraphs), [p.text for p in d.paragraphs])
chk("una barra in mezzo a una frase, e una riga sola, restano testo", {"Il prezzo è 3 | 4, a scelta.", "| una riga sola |"} <= {p.text for p in d.paragraphs}, [p.text for p in d.paragraphs])
import pypdf
pdf = "\n".join(p.extract_text() for p in pypdf.PdfReader(io.BytesIO(documenti.crea("pdf", "Gara", sezioni=CAPITOLI)[1])).pages)
chk("anche nel PDF", "---" not in pdf and "| Ada" not in pdf and "1.250,50" in pdf and pdf.index("Ecco com") < pdf.index("1.250,50") < pdf.index("Brava Ada"), pdf)
testo = documenti.crea("testo", "Gara", sezioni=CAPITOLI)[1].decode("utf-8-sig")
chk("in un file di testo le colonne dritte", "Nome  Punti\r\nAda   3" in testo.replace("\r\n", "\n").replace("\n", "\r\n") and "---:" not in testo, testo)
chk("i blocchi: tutto il testo resta", T.blocchi("a\n\n| x | y |\n| 1 | 2 |\n| 3 | 4 |\nb") == [("testo", "a\n"), ("tabella", [["x", "y"], ["1", "2"], ["3", "4"]]), ("testo", "b")] and T.blocchi("") == [("testo", "")] and T.blocchi("| a | b |") == [("testo", "| a | b |")], T.blocchi("a\n\n| x | y |\n| 1 | 2 |\n| 3 | 4 |\nb"))
chk("righe che non sono una tabella restano com'erano", T.a_barre(["Ada", "Ugo"]) == "" and T.a_barre([["Ada"], ["Ugo"]]) == "" and T.a_barre([{"testo": "a", "voci": ["b"]}, {"testo": "c", "voci": []}]) == "")
chk("le righe vuote da firmare restano", T.blocchi("Firme:\n| Nome | Firma |\n| --- | --- |\n|  |  |\n|  |  |") == [("testo", "Firme:"), ("tabella", [["Nome", "Firma"], ["", ""], ["", ""]])], T.blocchi("Firme:\n| Nome | Firma |\n| --- | --- |\n|  |  |\n|  |  |"))
print("TUTTO OK" if ok else "CI SONO FALLIMENTI")
sys.exit(0 if ok else 1)
